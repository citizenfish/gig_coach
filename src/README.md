# Core Code

The MicroPython firmware that runs on the device.

- `boot.py` — holds the power latch on
- `main.py` — entry point: buttons, session flow, screens, sounds, GPS speed
  and stroke rate
- `stroke.py` — stroke detection from the accelerometer
- `config.py` — pin assignments, colours, colour thresholds, countdown, split,
  speed and stroke settings. `SIMULATE = True` invents speed and rate for
  trying sessions indoors
- `logger.py` — raw data logging to the SD card (file layout described at its top)
- `webserver.py`, `web/` — the phone review page and the small server behind it
- `session.py` — session presets and the select/countdown/run/finish logic
- `sessions.json` — the session presets; edit to add or change sessions
- `splash.bin` — the start-up picture, made from `tools/splash/splash.svg` by
  `tools/make_splash.py`
- `sounds/` — the spoken "Flags up" prompt, made by `tools/make_voice.py`
- `hardware/` — display, power/battery, buttons, sound, SD card, accelerometer, GPS and Wi-Fi drivers
- `ui/` — seven-segment digit drawing, the main screen and the session screens

Buttons: the power button is START (short press start/stop, hold two seconds
for off); the board's BOOT button is NEXT (choose session).

Speed and rate: pace and distance come from GPS speed; the select screen
shows `GPS n` (satellites) in green or `NO GPS` in red, and the main screen
shows `NO GPS` while there is no fix. Stroke rate comes from the fore-and-aft
surge measured by the accelerometer, so the unit must be fixed with the
screen facing aft.

Logging: with a card fitted, each power-on makes a new numbered folder in
`gig/` on the card and records the accelerometer, gyroscope and GPS for the
whole outing, with session starts, splits and finishes marked. The select
screen shows `LOG n` in green, or `NO CARD` in red. Hold START to power off
before pulling the card. On a computer, `python3 tools/read_log.py <folder>`
makes CSV files.

Review on a phone: choose REVIEW, the last entry in the session list, and
press START. The unit starts its own Wi-Fi network and shows its name,
password and address (`http://192.168.4.1`). Join the network on the phone
and open the address in a browser: each outing's sessions are listed with
time, distance, pace, stroke rate, charts and splits, and the GPS track and
raw files can be downloaded. Any button returns to the session list and
switches Wi-Fi off. Nothing is logged while reviewing. The network name and
password are in `config.py`. `python3 tools/review_server.py <gig folder>`
runs the same page on a computer.

To stop the firmware from a computer, let `mpremote` interrupt it normally
(it then releases the card). Restarting MicroPython with the card still
mounted crashes the board.

Install on the board:

```sh
uvx mpremote cp src/boot.py :boot.py + cp src/config.py :config.py + cp src/main.py :main.py + cp src/logger.py :logger.py + cp src/session.py :session.py + cp src/webserver.py :webserver.py + cp src/stroke.py :stroke.py + cp src/sessions.json :sessions.json + cp src/splash.bin :splash.bin + cp -r src/hardware src/ui src/sounds src/web :
uvx mpremote reset
```
