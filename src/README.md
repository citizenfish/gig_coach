# Core Code

The MicroPython firmware that runs on the device.

- `boot.py` — holds the power latch on
- `main.py` — entry point: buttons, session flow, screens and sounds. Boat speed
  and stroke rate are still simulated (the main screen shows "SIM")
- `config.py` — pin assignments, colours, colour thresholds, countdown and split settings
- `logger.py` — raw data logging to the SD card (file layout described at its top)
- `session.py` — session presets and the select/countdown/run/finish logic
- `sessions.json` — the session presets; edit to add or change sessions
- `sounds/` — the spoken "Flags up" prompt, made by `tools/make_voice.py`
- `hardware/` — display, power/battery, buttons, sound, SD card, accelerometer and GPS drivers
- `ui/` — seven-segment digit drawing, the main screen and the session screens

Buttons: the power button is START (short press start/stop, hold two seconds
for off); the board's BOOT button is NEXT (choose session).

Logging: with a card fitted, each power-on makes a new numbered folder in
`gig/` on the card and records the accelerometer, gyroscope and GPS for the
whole outing, with session starts, splits and finishes marked. The select
screen shows `LOG n` in green, or `NO CARD` in red. Hold START to power off
before pulling the card. On a computer, `python3 tools/read_log.py <folder>`
makes CSV files.

To stop the firmware from a computer, let `mpremote` interrupt it normally
(it then releases the card). Restarting MicroPython with the card still
mounted crashes the board.

Install on the board:

```sh
uvx mpremote cp src/boot.py :boot.py + cp src/config.py :config.py + cp src/main.py :main.py + cp src/logger.py :logger.py + cp src/session.py :session.py + cp src/sessions.json :sessions.json + cp -r src/hardware src/ui src/sounds :
uvx mpremote reset
```
