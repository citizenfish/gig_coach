"""Gig Coach firmware entry point.

Boat speed comes from the GPS and stroke rate from the accelerometer. With
config.SIMULATE set both are invented instead, for trying sessions indoors,
and the main screen is tagged "SIM".

REVIEW, the last entry in the session list, switches on the unit's own
Wi-Fi network and serves the logs to a phone's browser.

Raw accelerometer and GPS data are logged to the SD card from power-on to
power-off, with session events marking where each piece starts and ends.
"""
import math
import time

import config
import logger
import session
from hardware import sdcard, sound
from hardware.buttons import LONG, SHORT, Button
from hardware.display import Display
from hardware.gps import GPS
from hardware import imu as imu_driver
from hardware.imu import IMU
from hardware.power import Power
from stroke import StrokeDetector
from ui import session_screens
from ui.main_screen import MainScreen
from ui.segments import draw_text

VOICE_FLAGS_UP = "sounds/flags_up.wav"
TICK_BEEP = ((440, 80),)
LAST_TICKS_BEEP = ((660, 120),)
GO_BEEP = ((1500, 800),)  # loud, high and long: unmistakable
GO_VOLUME = 0.9
SPLIT_BEEP = ((880, 80), (0, 60), (880, 80))
FINISH_BEEP = ((523, 150), (659, 150), (784, 150), (1047, 450))


def simulated_boat(run_s):
    """Speed (m/s) and stroke rate for a boat run_s seconds into a piece:
    a racing start settling to about 2:45 per 500 m at rate 31."""
    speed = 3.0 * (1 - math.exp(-run_s / 3)) + 0.15 * math.sin(run_s / 5)
    rate = 31 + 5 * math.exp(-run_s / 10) + math.sin(run_s / 9)
    return speed, rate


def play_events(events):
    for event in events:
        kind = event[0]
        if kind == "tick":
            if event[1] == config.COUNTDOWN_S:
                # The first second of the countdown is the spoken warning.
                sound.play_wav(VOICE_FLAGS_UP) or sound.play(TICK_BEEP)
            else:
                sound.play(LAST_TICKS_BEEP if event[1] <= 3 else TICK_BEEP)
        elif kind == "go":
            sound.play(GO_BEEP, GO_VOLUME)
        elif kind == "split":
            sound.play(SPLIT_BEEP)
        elif kind == "finish":
            sound.play(FINISH_BEEP)


def log_status(log, imu):
    """Text and colour for the logging indicator on the select screen."""
    if log is None:
        return "NO CARD", config.RED
    if not log.ok:
        return "CARD ERROR", config.RED
    if imu is None:
        return "NO IMU", config.RED
    return "LOG %d" % log.number, config.GREEN


def review(display, start_button, next_button):
    """Serve the logs over the unit's own Wi-Fi until a button is pressed."""
    from hardware import wifi
    from webserver import Server

    address = wifi.start()
    server = None
    try:
        server = Server(config.LOG_ROOT)
        shown = -1
        while True:
            server.poll()
            if server.requests != shown:
                shown = server.requests
                session_screens.draw_review(
                    display, config.WIFI_NAME, config.WIFI_PASSWORD, "http://" + address, shown
                )
            if start_button.poll() or next_button.poll():
                break
            time.sleep_ms(10)
    finally:
        if server:
            server.stop()
        wifi.stop()


def show_splash(display, path="splash.bin"):
    """Fill the screen with the start-up picture (made by
    tools/make_splash.py). Returns False if the file is missing."""
    try:
        with open(path, "rb") as f:
            if f.readinto(display.buffer) != len(display.buffer):
                return False
    except OSError:
        return False
    display.update()
    return True


def main():
    power = Power()
    display = Display()
    splash_until = time.ticks_add(time.ticks_ms(), config.SPLASH_MS) if show_splash(display) else None
    sound.startup_beep()
    main_screen = MainScreen(display)
    start_button = Button(power.key)
    next_button = Button(config.PIN_BTN_NEXT)
    presets = list(session.load_presets())
    presets.append({"name": "REVIEW", "distance_m": None, "rate_target": None, "review": True})
    ctl = session.SessionController(presets, config.COUNTDOWN_S, config.SPLIT_M)

    log = logger.OutingLog() if sdcard.mount() else None
    if splash_until is not None:
        time.sleep_ms(max(0, time.ticks_diff(splash_until, time.ticks_ms())))
    try:
        run(power, display, main_screen, start_button, next_button, ctl, log)
    finally:
        # Also reached when stopped from a computer: restarting MicroPython
        # with the card still mounted crashes the board.
        if log:
            log.close()
        sdcard.unmount()


def run(power, display, main_screen, start_button, next_button, ctl, log):
    gps = GPS()
    try:
        imu = IMU()
    except OSError:
        imu = None
    imu_at = 0
    last_state = ctl.state
    strokes = StrokeDetector(
        imu_driver.SAMPLE_HZ, imu_driver.ACC_LSB_PER_G, config.STROKE_MIN_G, config.STROKE_MAX_SPM
    )
    gps_text = ""
    time_logged = False

    boot = time.ticks_ms()
    battery = power.battery_percent()
    battery_at = 0
    last_draw = -1000
    dirty = True
    while True:
        now = time.ticks_diff(time.ticks_ms(), boot)

        pressed = start_button.poll()
        if pressed == LONG:
            display.fb.fill(config.BLACK)
            draw_text(display.fb, "POWER OFF", 12, 140, config.RED, 3)
            display.update()
            if log:
                log.event(now, "power_off")
                log.close()
            sdcard.unmount()
            power.off()
            log = None  # on USB power the unit stays alive
            dirty = True
        elif pressed == SHORT and ctl.state == session.SELECT and ctl.preset.get("review"):
            if log and log.ok:
                log.event(now, "review")
                log.service(now + config.LOG_FLUSH_MS)  # write out what is buffered
            review(display, start_button, next_button)
            if imu:
                imu.read()  # throw away what piled up meanwhile
            imu_at = now = time.ticks_diff(time.ticks_ms(), boot)
            if log and log.ok:
                log.event(now, "review_end")
            dirty = True
        elif pressed == SHORT:
            ctl.press_start(now)
            dirty = True
        if next_button.poll() == SHORT:
            ctl.press_next()
            dirty = True

        logging = log is not None and log.ok
        new_strokes = 0
        if imu and now - imu_at >= config.IMU_READ_MS:
            imu_at = now
            samples = imu.read()
            new_strokes = strokes.feed(samples)
            if logging:
                log.imu(now, samples)
        for sentence in gps.sentences(now):
            if logging:
                log.gps(now, sentence)

        fix = gps.has_fix(now)
        if fix and logging and not time_logged and gps.utc:
            # The unit has no clock of its own: this dates the outing.
            time_logged = True
            log.event(now, "gps_time", gps.utc)
        if config.SIMULATE:
            if ctl.state == session.RUNNING:
                speed, rate = simulated_boat(ctl.elapsed_s)
            else:
                speed, rate = 0.0, None
            shown_speed = speed
        else:
            rate = strokes.rate
            speed = gps.speed(now)
            # Speed varies within each stroke, so show it averaged over
            # whole strokes.
            window = config.PACE_STROKES * 60_000 / rate if rate else config.PACE_WINDOW_MS
            shown_speed = gps.average_speed(now, window) or 0.0
        events = ctl.update(now, speed, rate)
        if events:
            dirty = True
        if new_strokes and logging:
            log.stroke(now, rate, speed, ctl.distance_m)

        text = "GPS %d" % gps.satellites if fix else "NO GPS"
        if text != gps_text:
            gps_text = text
            dirty = True

        if now - battery_at > 10_000:
            battery = power.battery_percent()
            battery_at = now

        state = ctl.state
        if logging:
            if state != last_state:
                detail = ctl.preset["name"]
                if state == session.FINISHED:
                    detail += ";%.1f s;%d m" % (ctl.elapsed_s, ctl.distance_m)
                log.event(now, state, detail)
            for event in events:
                if event[0] == "split":
                    log.event(now, "split", "%d;%.1f s" % (event[1], ctl.elapsed_s))
            log.service(now)
            if not log.ok:
                dirty = True  # show the card error
        last_state = state
        if state == session.RUNNING and now - last_draw >= 500:
            dirty = True
        if dirty:
            dirty = False
            last_draw = now
            name = ctl.preset["name"]
            if state == session.SELECT:
                session_screens.draw_select(
                    display,
                    ctl.presets,
                    ctl.index,
                    battery,
                    *log_status(log, imu),
                    gps_text,
                    config.GREEN if fix else config.RED,
                )
            elif state == session.COUNTDOWN:
                session_screens.draw_countdown(display, name, ctl.countdown_left)
            elif state == session.RUNNING:
                to_go = ctl.remaining_m
                main_screen.render(
                    500 / shown_speed if shown_speed > 0.5 else None,
                    rate,
                    ctl.distance_m if to_go is None else to_go,
                    ctl.elapsed_s,
                    ctl.preset["rate_target"],
                    "SIM" if config.SIMULATE else "" if fix else "NO GPS",
                    config.CYAN if config.SIMULATE else config.RED,
                    battery,
                    "DIST m" if to_go is None else "TO GO m",
                )
            else:
                session_screens.draw_results(
                    display, name, ctl.elapsed_s, ctl.avg_pace_s, ctl.avg_rate, ctl.distance_m
                )

        # Sounds block, so the screen is drawn first and the accelerometer
        # buffer is emptied: it holds 1.2 s and the longest sound is 1 s.
        if events:
            if imu:
                imu_at = time.ticks_diff(time.ticks_ms(), boot)
                samples = imu.read()
                if strokes.feed(samples) and logging:
                    log.stroke(imu_at, strokes.rate, speed, ctl.distance_m)
                if logging:
                    log.imu(imu_at, samples)
            play_events(events)
        time.sleep_ms(10)


main()
