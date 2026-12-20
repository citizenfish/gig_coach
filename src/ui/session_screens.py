"""Screens around a session: choosing one, the countdown and the results."""
import config
from ui.segments import draw_number, draw_number_right, draw_text, number_width, text_width

_MARGIN = 8
_RIGHT = config.SCREEN_W - _MARGIN


def _format_time(seconds):
    seconds = int(seconds + 0.5)
    if seconds >= 3600:
        return "%d:%02d:%02d" % (seconds // 3600, seconds // 60 % 60, seconds % 60)
    return "%02d:%02d" % (seconds // 60, seconds % 60)


def _format_pace(seconds):
    if seconds is None or seconds >= 600:
        return "-:--"
    seconds = int(seconds + 0.5)
    return "%d:%02d" % (seconds // 60, seconds % 60)


def draw_select(
    display,
    presets,
    index,
    battery_pct=None,
    log_text="",
    log_color=config.GREY,
    gps_text="SESSION",
    gps_color=config.CYAN,
):
    fb = display.fb
    fb.fill(config.BLACK)
    draw_text(fb, gps_text, _MARGIN, 6, gps_color)
    if battery_pct is not None:
        bat = "%d%%" % battery_pct
        draw_text(fb, bat, _RIGHT - text_width(bat), 6, config.RED if battery_pct < 20 else config.GREY)
    fb.hline(0, 28, config.SCREEN_W, config.GREY)

    row_h = 42
    visible = 6
    first = max(0, min(index - visible + 1, len(presets) - visible)) if index >= visible else 0
    for row, i in enumerate(range(first, min(first + visible, len(presets)))):
        y = 34 + row * row_h
        name = presets[i]["name"][:9]
        if i == index:
            fb.fill_rect(0, y, config.SCREEN_W, row_h - 4, config.YELLOW)
            draw_text(fb, name, _MARGIN, y + 7, config.BLACK, 3)
        else:
            draw_text(fb, name, _MARGIN, y + 7, config.WHITE, 3)

    fb.hline(0, 290, config.SCREEN_W, config.GREY)
    draw_text(fb, "NEXT: change", _MARGIN, 296, config.GREY, 1)
    draw_text(fb, log_text, _RIGHT - text_width(log_text, 1), 296, log_color, 1)
    draw_text(fb, "START: go", _MARGIN, 308, config.GREY, 1)
    draw_text(fb, "hold START: off", _RIGHT - text_width("hold START: off", 1), 308, config.GREY, 1)
    display.update()


def draw_review(display, wifi_name, password, address, requests):
    fb = display.fb
    fb.fill(config.BLACK)
    draw_text(fb, "REVIEW", _MARGIN, 10, config.CYAN, 3)
    fb.hline(0, 44, config.SCREEN_W, config.GREY)
    y = 58
    for label, value in (("1 JOIN WI-FI", wifi_name), ("2 PASSWORD", password or "none"), ("3 OPEN IN BROWSER", address)):
        draw_text(fb, label, _MARGIN, y, config.GREY, 1)
        draw_text(fb, value, _MARGIN, y + 14, config.WHITE, 2)
        y += 62
    draw_text(fb, "pages sent: %d" % requests, _MARGIN, 260, config.GREEN if requests else config.GREY, 1)
    fb.hline(0, 290, config.SCREEN_W, config.GREY)
    draw_text(fb, "Not logging while here", _MARGIN, 296, config.GREY, 1)
    draw_text(fb, "START: back", _MARGIN, 308, config.GREY, 1)
    display.update()


def draw_countdown(display, name, seconds_left):
    fb = display.fb
    fb.fill(config.BLACK)
    draw_text(fb, name[:9], (config.SCREEN_W - text_width(name[:9], 3)) // 2, 10, config.CYAN, 3)
    s = "%d" % seconds_left
    w, h, t, gap = 90, 190, 22, 16
    x = (config.SCREEN_W - number_width(s, w, t, gap)) // 2
    color = config.RED if seconds_left <= 3 else config.WHITE
    draw_number(fb, s, x, 60, w, h, t, gap, color)
    draw_text(fb, "START: cancel", (config.SCREEN_W - text_width("START: cancel")) // 2, 290, config.GREY)
    display.update()


def draw_results(display, name, time_s, avg_pace_s, avg_rate, distance_m):
    fb = display.fb
    fb.fill(config.BLACK)
    draw_text(fb, name[:9], _MARGIN, 4, config.CYAN)
    draw_text(fb, "DONE", _RIGHT - text_width("DONE"), 4, config.GREEN)
    fb.hline(0, 24, config.SCREEN_W, config.GREY)

    draw_text(fb, "TIME", _MARGIN, 30, config.GREY)
    t = _format_time(time_s)
    w = 36 if len(t) <= 5 else 28
    draw_number(fb, t, _MARGIN, 50, w, 64, 9, 6, config.WHITE)

    draw_text(fb, "AVG /500m", _MARGIN, 124, config.GREY)
    draw_number(fb, _format_pace(avg_pace_s), _MARGIN, 144, 36, 64, 9, 6, config.WHITE)
    fb.hline(0, 216, config.SCREEN_W, config.GREY)

    draw_text(fb, "AVG RATE", _MARGIN, 222, config.GREY)
    draw_text(fb, "DIST m", _RIGHT - text_width("DIST m"), 222, config.GREY)
    rate = "--" if avg_rate is None else "%d" % int(avg_rate + 0.5)
    draw_number(fb, rate, _MARGIN, 242, 18, 44, 5, 3, config.YELLOW)
    draw_number_right(fb, "%d" % int(distance_m + 0.5), _RIGHT, 242, 18, 44, 5, 3, config.WHITE)

    draw_text(fb, "START: done", _MARGIN, 300, config.GREY)
    display.update()
