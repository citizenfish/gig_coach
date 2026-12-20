"""ATGM336H GPS bring-up test.

Run from the host:  uvx mpremote run prototyping/gps_test.py

Step 1 passively watches the RX pin for activity (no pins are driven), so a
wiring fault shows up as "no edges" rather than silence from the UART.
Step 2 opens the UART and prints raw NMEA for 15 s, with a summary of fix
state from GGA sentences.

Wiring: GPS TX -> PIN_RX, GPS RX -> PIN_TX, GPS VCC -> 3V3, GPS GND -> GND.
"""
import time

from machine import UART, Pin

PIN_RX = 18  # ESP32 receives here: connect to GPS TX
PIN_TX = 15  # ESP32 transmits here: connect to GPS RX
BAUD = 9600  # ATGM336H default

pin = Pin(PIN_RX, Pin.IN)
last = pin.value()
edges = 0
t0 = time.ticks_ms()
while time.ticks_diff(time.ticks_ms(), t0) < 2500:
    v = pin.value()
    if v != last:
        edges += 1
        last = v
print("GPIO %d: %d edges in 2.5 s" % (PIN_RX, edges))
if edges == 0:
    print("No activity on RX pin - check wiring/power (GPS TX must go to GPIO %d)." % PIN_RX)
    raise SystemExit

uart = UART(1, baudrate=BAUD, rx=PIN_RX, tx=PIN_TX, timeout=200)
sentences = 0
fix = None
sats = None
t0 = time.ticks_ms()
while time.ticks_diff(time.ticks_ms(), t0) < 15000:
    line = uart.readline()
    if not line:
        continue
    try:
        s = line.decode().strip()
    except UnicodeError:
        continue
    if not s.startswith("$"):
        continue
    sentences += 1
    print(s)
    f = s.split(",")
    if f[0][3:] == "GGA" and len(f) > 7:
        fix = f[6]
        sats = f[7]

print("\n%d NMEA sentences received" % sentences)
print("GGA fix quality: %s (0 = no fix), satellites in use: %s" % (fix, sats))
