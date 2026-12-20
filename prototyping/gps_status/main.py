"""Standalone GPS status screen, for finding a good antenna position on battery.

Deploy (also needs config.py, hardware/ and ui/ from prototyping/display_demo):
    uvx mpremote cp prototyping/gps_status/boot.py :boot.py
    uvx mpremote cp prototyping/gps_status/main.py :main.py

Power: press the button briefly to turn on (boot.py latches the power).
Hold the button for 2 s to turn off. On USB power the board cannot turn off.
"""
import time

from machine import ADC, UART, Pin

import config
from hardware.display_st7789 import Display
from ui.components import draw_scaled_text

PIN_PWR_LATCH = 7
PIN_PWR_KEY = 6  # low while pressed
PIN_BAT_ADC = 8  # battery voltage through a 1/3 divider
PIN_GPS_RX = 18
PIN_GPS_TX = 15

RED = 0xF800
YELLOW = 0xFFE0
GREY = 0x8410

latch = Pin(PIN_PWR_LATCH, Pin.OUT, value=1)
key = Pin(PIN_PWR_KEY, Pin.IN, Pin.PULL_UP)
bat_adc = ADC(Pin(PIN_BAT_ADC), atten=ADC.ATTN_11DB)

display = Display()
fb = display.fb
uart = UART(1, baudrate=9600, rx=PIN_GPS_RX, tx=PIN_GPS_TX, rxbuf=2048, timeout=50)

state = {
    "fix": "0",
    "used": "0",
    "hdop": "",
    "utc": "",
    "lat": "",
    "lon": "",
    "knots": "",
    "view": {"GP": 0, "BD": 0},
    "snr": {"GP": [], "BD": []},
    "count": 0,
}
snr_acc = {"GP": [], "BD": []}


def parse(line):
    try:
        s = line.decode().strip()
    except UnicodeError:
        return
    if not s.startswith("$") or "*" not in s:
        return
    f = s[1:].split("*")[0].split(",")
    talker, kind = f[0][:2], f[0][2:]
    state["count"] += 1
    if kind == "GGA" and len(f) > 8:
        state["utc"] = f[1]
        state["lat"] = f[2] + f[3]
        state["lon"] = f[4] + f[5]
        state["fix"] = f[6] or "0"
        state["used"] = f[7] or "0"
        state["hdop"] = f[8]
    elif kind == "RMC" and len(f) > 7:
        state["knots"] = f[7]
    elif kind == "GSV" and len(f) > 3 and talker in snr_acc:
        if f[2] == "1":
            snr_acc[talker] = []
        snr_acc[talker] += [int(x) for x in f[7::4] if x.isdigit()]
        if f[2] == f[1]:  # last message of the group
            state["view"][talker] = int(f[3] or 0)
            state["snr"][talker] = snr_acc[talker]


def battery_volts():
    uv = sum(bat_adc.read_uv() for _ in range(8)) // 8
    return uv * 3 / 1_000_000


def text(s, x, y, color=config.WHITE, scale=2):
    draw_scaled_text(fb, s, x, y, color, scale)


def render(uptime_s):
    has_fix = state["fix"] not in ("0", "")
    snrs = state["snr"]["GP"] + state["snr"]["BD"]
    tracked = len(snrs)
    in_view = state["view"]["GP"] + state["view"]["BD"]

    fb.fill(config.BLACK)
    text("GPS STATUS", 8, 6, config.CYAN)
    text("%.2fV" % battery_volts(), 168, 6, GREY, 1)
    text("%ds" % uptime_s, 168, 16, GREY, 1)
    fb.hline(8, 28, 224, config.WHITE)

    if has_fix:
        text("FIX", 8, 38, config.GREEN, 5)
    else:
        text("NO FIX", 8, 38, RED, 4)

    text("SIGNAL SATS", 8, 86, GREY)
    text(str(tracked), 8, 106, config.GREEN if tracked >= 4 else YELLOW if tracked else RED, 6)
    text("best", 130, 106, GREY)
    text("%d dB" % (max(snrs) if snrs else 0), 130, 126)

    text("IN VIEW %d" % in_view, 8, 164)
    text("GPS %d BDS %d" % (state["view"]["GP"], state["view"]["BD"]), 8, 184, GREY)
    text("USED %s HDOP %s" % (state["used"], state["hdop"] or "-"), 8, 204)

    utc = state["utc"]
    text("UTC " + ("%s:%s:%s" % (utc[0:2], utc[2:4], utc[4:6]) if len(utc) >= 6 else "--"), 8, 232)
    text(state["lat"] or "lat --", 8, 252, GREY)
    text(state["lon"] or "lon --", 8, 272, GREY)
    text("%s kn" % (state["knots"] or "-"), 8, 296)
    text("rx %d" % state["count"], 150, 302, GREY, 1)
    display.update()


def check_power_key(released):
    """Power off after a 2 s hold, ignoring the press that switched us on."""
    if key.value():
        return True
    if not released:
        return False
    t0 = time.ticks_ms()
    while not key.value():
        if time.ticks_diff(time.ticks_ms(), t0) > 2000:
            fb.fill(config.BLACK)
            text("POWER OFF", 12, 140, RED, 3)
            display.update()
            while not key.value():
                time.sleep_ms(20)
            latch.value(0)
            time.sleep(1)  # still alive only if on USB power
            return True
        time.sleep_ms(20)
    return True


def main():
    start = time.ticks_ms()
    last_draw = start
    released = False
    pending = False
    render(0)
    while True:
        line = uart.readline()
        if line:
            parse(line)
            pending = True
        released = check_power_key(released)
        now = time.ticks_ms()
        # Draw in the quiet gap after each 1 Hz burst, or every 2 s if silent.
        if (pending and not uart.any()) or time.ticks_diff(now, last_draw) > 2000:
            if time.ticks_diff(now, last_draw) >= 900:
                render(time.ticks_diff(now, start) // 1000)
                last_draw = time.ticks_ms()
                pending = False


main()
