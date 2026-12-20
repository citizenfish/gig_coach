# 02 — Requirements and design discussion

Captured from discussion on 2026-12-20. This is the working statement of what
the unit must do; update it as decisions change.

## Principles

1. **Simple on the water.** The cox needs four things: boat speed as time per
   500 m, stroke rate, session distance and session time. Nothing else on screen.
2. **Usable with cold, wet hands.** No fiddly UI. Physical buttons, not touch.
3. **Rich data off the water.** Log as much as possible for technique coaching;
   analysis happens after the outing, not on the unit's screen.

## Decisions so far

| Topic | Decision |
|-------|----------|
| Mounting | Strapped to the stroke rower's seat, facing the cox |
| Input | Physical buttons, probably two (start/stop and next). No touch on the water |
| Review after outing | Phone first, laptop also supported |
| Sunlight readability | Parked for later |
| GPS module | Current ATGM336H is for bench testing; a better unit will be sourced |
| Oar units | Wanted, but built after the core unit works |

## Core unit

### Display

- One screen: pace per 500 m and stroke rate large; distance and time smaller.
- Pace is averaged over whole strokes (starting point: last three) because a
  gig's speed varies within each stroke.
- The cox reads it from roughly a metre away on a 2.8" screen, so digits must
  be as large as the screen allows. Whether four numbers are legible at that
  distance needs testing in the boat.

### Input and feedback

- Two buttons: start/stop, and next (choose session).
- The unit is on the stroke seat, so it may be out of easy reach while
  steering. A wired remote button near the cox is an option to consider.
- Sound through the speaker: countdown beeps, a beep every 500 m, finish tone.
- Automatic behaviour to cut button presses: start timing on the first stroke,
  pause when the boat stops.
- Pin budget: the board has two spare GPIOs (15, 18), both used by the GPS.
  Two buttons need the GPS moved to GPIO 43/44 or an I2C input expander. The
  power button (GPIO 6) is already readable and can serve as one button.

### Stroke rate

- Measured from the unit's own accelerometer: the boat surges once per stroke.
- Fixed mounting on the seat gives a known, constant orientation.
- Implemented (2026-12-20) in `src/stroke.py`: finds gravity, takes the
  level fore-and-aft acceleration through the screen, smooths it and counts
  one stroke per swing. Rate is the average of the last three strokes and
  blanks after six seconds without one. Checked only with invented
  waveforms (18-42 spm); `tools/read_log.py` replays a logged outing
  through it for tuning.
- To be proven with logged data from a real outing.

### Standard sessions

- Presets stored in an editable file: 500 m sprint, 1 km time trial, 2 km time
  trial, and free rowing ("just row").
- Flow: choose session, press start, ten-second countdown with beeps, automatic
  finish at the target distance, results screen held until dismissed.
- Implemented in `src/session.py` (2026-12-20) with simulated boat speed:
  - NEXT steps through the presets; START begins the countdown.
  - Countdown beeps each second, higher for the last three, long beep on go.
    START during the countdown cancels.
  - Distance sessions count down metres to go and finish automatically;
    "just row" counts up. START while running stops early.
  - A voice says "Flags up" as the countdown starts (Mac synthetic voice for
    now; `tools/make_voice.py` makes the clip, with a beep as fallback).
    A spoken "Go" was tried and rejected as not urgent enough: go is a loud,
    high, long beep.
  - Double beep every 500 m; rising tones at the finish.
  - Results: time, average pace, average rate, distance. START dismisses.
  - A preset may carry `rate_target`, which drives the rate colours.
- Prototype buttons: power button as START, the board's BOOT button (GPIO 0)
  as NEXT. No extra pins needed, but both are tiny; real buttons come with
  the enclosure.
- Colours: pace green up to 3:00 per 500 m, amber slower than 3:00, red slower
  than 4:00. Rate yellow with no target; with a target, red below, green
  within 1 spm, amber above. Thresholds are in `src/config.py`.

### Logging

- Everything raw to SD card per session: GPS at 10 Hz, boat accelerometer and
  gyroscope at high rate, and a per-stroke summary.
- Implemented (2026-12-20) in `src/logger.py`: one folder per power-on, raw
  accelerometer and gyroscope at about 106 samples a second, every GPS
  sentence, and session events, all on one clock. Data reaches the card
  within two seconds. Measured on the bench with the unit idle: no full
  buffers; about 7 MB an hour, so the 8 GB card holds about a thousand
  hours. A bench session showed the finish tone overfilling the chip's
  1.2 s buffer once; the buffer is now emptied just before each sound.
- Each detected stroke is logged with rate, speed and distance
  (`strokes.csv`).
- Not yet logged: GPS at 10 Hz (the bench module sends once a second).
- Pace and distance now come from GPS speed (2026-12-20): speeds under
  0.3 m/s count as stopped; the pace shown is the average over the last
  three strokes (three seconds when the rate is unknown). Not yet tried
  with a GPS fix.
- Crew-level technique measures available from the boat alone: distance per
  stroke, check at the catch, speed variation within the stroke, boat roll.

### Getting data to the phone

- Phone is the priority, laptop second.
- Simplest route to try first: the unit acts as a Wi-Fi hotspot and serves a
  web page, so the phone needs no app. The same page works on a laptop.
- Also export standard files (GPX, CSV) for other tools.
- First version (2026-12-20): REVIEW in the session list starts the hotspot
  and a small web server (`src/webserver.py`, `src/web/index.html`). The
  page lists outings and sessions, shows per-session figures, pace and rate
  charts by stroke and 500 m splits, makes a GPX track on the phone and
  links the raw files. Outings are dated from the first GPS fix. Wi-Fi is
  off except in REVIEW. Checked on the bench with invented data and by the
  unit fetching from itself; not yet tried from a real phone.

## Oar units (later phase)

Six small units, one per oar, to give per-rower data: catch and finish timing
against stroke, arc length, drive-to-recovery ratio, consistency.

- Sensor: six-axis (accelerometer plus gyroscope); oar angle needs the gyro.
- Radio: prefer connectionless (Bluetooth advertising or ESP-NOW) over six
  simultaneous Bluetooth connections. Firmware connection limit not yet checked.
- Timing between units needs to be good to about 10-20 ms.
- Each unit logs raw data itself and sends a per-stroke summary live.
- Practical load: six waterproof, rechargeable devices to maintain.

## Build order

1. Core unit: display, stroke rate, pace, distance, time, logging.
2. Buttons, sessions, countdown and sounds.
3. Phone review over Wi-Fi.
4. Oar units.

## Open questions

- Is the screen legible from the cox's seat, and in sunlight? (parked)
- Remote button for the cox, or buttons on the unit only?
- Which replacement GPS module?
- Battery life target for an outing, and whether charging works (see
  `01-hardware-bringup.md`).
- Waterproof enclosure and seat mount.
