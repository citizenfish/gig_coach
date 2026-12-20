"""Gig Coach firmware entry point.

For now this drives the main screen with SIMULATED values so the layout can be
judged for legibility. No GPS or stroke detection is wired in yet.
"""
import math
import time

import config
from hardware import sound
from hardware.display import Display
from hardware.power import Power
from ui.main_screen import MainScreen
from ui.segments import draw_text


def demo_values(t):
    """Numbers that sweep through every colour band on the main screen.

    Pace swings between about 2:30 and 4:10. A rate target of 31 is switched
    on and off every 30 seconds while the rate drifts between 28 and 34.
    """
    pace = 200 + 50 * math.sin(t / 7)
    rate = 31 + 3 * math.sin(t / 11)
    target = 31 if int(t) // 30 % 2 else None
    return pace, rate, target


def main():
    power = Power()
    sound.startup_beep()
    display = Display()
    screen = MainScreen(display)

    start = time.ticks_ms()
    last = start
    distance = 0.0
    battery = power.battery_percent()
    frame = 0
    while True:
        now = time.ticks_ms()
        t = time.ticks_diff(now, start) / 1000
        pace, rate, target = demo_values(t)
        distance += 500 / pace * time.ticks_diff(now, last) / 1000
        last = now
        if frame % 20 == 0:
            battery = power.battery_percent()
        frame += 1
        screen.render(pace, rate, distance, t, target, "DEMO", config.CYAN, battery)

        # Wait for the next half second, watching the power button.
        while time.ticks_diff(time.ticks_ms(), now) < 500:
            if power.off_requested():
                display.fb.fill(config.BLACK)
                draw_text(display.fb, "POWER OFF", 12, 140, config.RED, 3)
                display.update()
                power.off()
            time.sleep_ms(20)


main()
