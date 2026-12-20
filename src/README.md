# Core Code

The MicroPython firmware that runs on the device.

- `boot.py` — holds the power latch on
- `main.py` — entry point: buttons, session flow, screens and sounds. Boat speed
  and stroke rate are still simulated (the main screen shows "SIM")
- `config.py` — pin assignments, colours, colour thresholds, countdown and split settings
- `session.py` — session presets and the select/countdown/run/finish logic
- `sessions.json` — the session presets; edit to add or change sessions
- `sounds/` — the spoken "Flags up" prompt, made by `tools/make_voice.py`
- `hardware/` — display, power/battery, buttons and sound drivers
- `ui/` — seven-segment digit drawing, the main screen and the session screens

Buttons: the power button is START (short press start/stop, hold two seconds
for off); the board's BOOT button is NEXT (choose session).

Install on the board:

```sh
uvx mpremote cp src/boot.py :boot.py + cp src/config.py :config.py + cp src/main.py :main.py + cp src/session.py :session.py + cp src/sessions.json :sessions.json + cp -r src/hardware src/ui src/sounds :
uvx mpremote reset
```
