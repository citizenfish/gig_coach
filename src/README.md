# Core Code

The MicroPython firmware that runs on the device.

- `boot.py` — holds the power latch on
- `main.py` — entry point. Currently drives the main screen with simulated values
- `config.py` — pin assignments and colours
- `hardware/` — display, power/battery and sound drivers
- `ui/` — seven-segment digit drawing and the main screen

Install on the board:

```sh
uvx mpremote cp src/boot.py :boot.py + cp src/config.py :config.py + cp src/main.py :main.py + cp -r src/hardware src/ui :
uvx mpremote reset
```
