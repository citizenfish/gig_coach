"""Standalone GPS status screen, for finding a good antenna position on battery.

Deploy (also needs config.py, hardware/ and ui/ from prototyping/display_demo):
    uvx mpremote cp prototyping/gps_status/boot.py :boot.py
    uvx mpremote cp prototyping/gps_status/main.py :main.py

Power: press the button briefly to turn on (boot.py latches the power).
Hold the button for 2 s to turn off. On USB power the board cannot turn off.
"""
import time

from machine import ADC, I2S, UART, Pin

import config
from hardware.display_st7789 import Display
from ui.components import draw_scaled_text

PIN_PWR_LATCH = 7
PIN_PWR_KEY = 6  # low while pressed
PIN_BAT_ADC = 8  # battery voltage through a 1/3 divider
PIN_GPS_RX = 18
PIN_GPS_TX = 15
PIN_I2S_BCK = 48
PIN_I2S_LRCK = 38
PIN_I2S_DIN = 47

RED = 0xF800
YELLOW = 0xFFE0
GREY = 0x8410

latch = Pin(PIN_PWR_LATCH, Pin.OUT, value=1)
key = Pin(PIN_PWR_KEY, Pin.IN, Pin.PULL_UP)
bat_adc = ADC(Pin(PIN_BAT_ADC), atten=ADC.ATTN_11DB)



def startup_beep(volume=0.3):
    """BBC Micro style power-on sound: a low "boo" then the higher "beep".

    Square waves, like the Beeb's sound chip. The beep is the BBC's bell
    pitch (about 516 Hz for 0.3 s); the boo is an octave below.
    """
    rate = 22050
    amp = int(32767 * volume)
    audio = I2S(
        0,
        sck=Pin(PIN_I2S_BCK),
        ws=Pin(PIN_I2S_LRCK),
        sd=Pin(PIN_I2S_DIN),
        mode=I2S.TX,
        bits=16,
        format=I2S.STEREO,
        rate=rate,
        ibuf=8192,
    )
    try:
        for freq, ms in ((258, 350), (516, 300)):
            n = rate // freq
            cycle = bytearray(n * 4)
            for i in range(n):
                v = amp if i < n // 2 else -amp
                cycle[i * 4] = cycle[i * 4 + 2] = v & 0xFF
                cycle[i * 4 + 1] = cycle[i * 4 + 3] = (v >> 8) & 0xFF
            for _ in range(freq * ms // 1000):
                audio.write(cycle)
        silence = bytearray(2048)
        for _ in range(5):  # flush the tail out of the I2S buffer
            audio.write(silence)
    finally:
        audio.deinit()


startup_beep()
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


# Resting LiPo voltage to state of charge, highest first.
BAT_CURVE = (
    (4.20, 100), (4.10, 90), (4.00, 80), (3.92, 70), (3.85, 60), (3.80, 50),
    (3.76, 40), (3.72, 30), (3.68, 20), (3.60, 10), (3.30, 0),
)
BAT_SLOT_MS = 10_000  # one averaged reading per slot
BAT_SLOTS = 12  # trend is taken across the last 2 minutes
BAT_RISE_MV = 3.0  # across the window: charging
BAT_FALL_MV = -1.5  # across the window: running from the battery

bat = {"v": 0.0, "sum": 0.0, "n": 0, "slot_start": time.ticks_ms(), "slots": []}


def battery_sample():
    """Average a burst of ADC readings and feed the trend window."""
    uv = 0
    for _ in range(200):
        uv += bat_adc.read_uv()
    v = uv / 200 * 3 / 1_000_000
    bat["v"] = v
    bat["sum"] += v
    bat["n"] += 1
    now = time.ticks_ms()
    if time.ticks_diff(now, bat["slot_start"]) >= BAT_SLOT_MS:
        bat["slots"].append(bat["sum"] / bat["n"])
        if len(bat["slots"]) > BAT_SLOTS:
            bat["slots"].pop(0)
        bat["sum"] = 0.0
        bat["n"] = 0
        bat["slot_start"] = now


def battery_percent(v):
    if v >= BAT_CURVE[0][0]:
        return 100
    for (v_hi, p_hi), (v_lo, p_lo) in zip(BAT_CURVE, BAT_CURVE[1:]):
        if v >= v_lo:
            return int(p_lo + (p_hi - p_lo) * (v - v_lo) / (v_hi - v_lo))
    return 0


def battery_state():
    """Guess the power state from the voltage trend.

    The board has no charger-status or USB-detect pin. On USB the battery is
    switched out of the supply path, so its voltage only moves if it is being
    charged; on battery it falls slowly under load.
    Returns (label, colour, trend in mV across the window or None).
    """
    slots = bat["slots"]
    if len(slots) < 4:
        return "MEASURING", GREY, None
    trend = (slots[-1] - slots[0]) * 1000
    if trend >= BAT_RISE_MV:
        return "CHARGING", config.GREEN, trend
    if trend <= BAT_FALL_MV:
        return "ON BATTERY", YELLOW, trend
    return "USB NO CHARGE", RED, trend


def text(s, x, y, color=config.WHITE, scale=2):
    draw_scaled_text(fb, s, x, y, color, scale)


def render(uptime_s):
    has_fix = state["fix"] not in ("0", "")
    snrs = state["snr"]["GP"] + state["snr"]["BD"]
    tracked = len(snrs)
    in_view = state["view"]["GP"] + state["view"]["BD"]

    battery_sample()
    label, colour, trend = battery_state()

    fb.fill(config.BLACK)
    text("GPS", 8, 4, config.CYAN)
    text("%3d%% %.2fV" % (battery_percent(bat["v"]), bat["v"]), 88, 4)
    text(label, 8, 24, colour)
    span = (len(bat["slots"]) - 1) * BAT_SLOT_MS // 1000
    trend_txt = "%+.1fmV in %ds" % (trend, span) if trend is not None else "trend --"
    text("bat %s  up %ds" % (trend_txt, uptime_s), 8, 43, GREY, 1)
    fb.hline(8, 54, 224, config.WHITE)

    if has_fix:
        text("FIX", 8, 60, config.GREEN, 4)
    else:
        text("NO FIX", 8, 60, RED, 4)

    text("SIGNAL SATS", 8, 98, GREY)
    text(str(tracked), 8, 116, config.GREEN if tracked >= 4 else YELLOW if tracked else RED, 5)
    text("best", 130, 116, GREY)
    text("%d dB" % (max(snrs) if snrs else 0), 130, 136)

    text("IN VIEW %d" % in_view, 8, 164)
    text("GPS %d BDS %d" % (state["view"]["GP"], state["view"]["BD"]), 8, 184, GREY)
    text("USED %s HDOP %s" % (state["used"], state["hdop"] or "-"), 8, 204)

    utc = state["utc"]
    text("UTC " + ("%s:%s:%s" % (utc[0:2], utc[2:4], utc[4:6]) if len(utc) >= 6 else "--"), 8, 228)
    text(state["lat"] or "lat --", 8, 248, GREY)
    text(state["lon"] or "lon --", 8, 268, GREY)
    text("%s kn" % (state["knots"] or "-"), 8, 292)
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
