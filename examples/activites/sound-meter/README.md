# Sound meter

Shows the sound level around the board on a gauge from 30 to 100 dB SPL,
updated every 200 ms, with the loudest level since the start. The serial
console receives the same readings.

## Hardware

- 1 STeaMi board, any release (V1a, V1b or V1c)
- Firmware v0.44.0 or later (see [`sound/README.md`](../README.md))

## Run

```bash
cd sound/sound_meter
mpremote mount . run main.py
```

## Screen

| Part | Content |
| --- | --- |
| Gauge | level from 30 to 100 dB SPL: green below 60, yellow from 60, red from 80 |
| Centre | level of the last 200 ms window, `--` when unavailable |
| Bottom | loudest level since the start |

## How it works

- **Windows**: `mic.set_window(200)` makes the microphone measure the sound
  over windows of 200 ms. `level_ready()` turns `True` each time a window
  completes, and `read()` returns its level: always the last completed
  window, so a slow loop never falls behind.
- **Screen first**: the screen is created and started before the
  microphone, so that its frame gets one large block of RAM (see
  [`sound/README.md`](../README.md)).
- **dB SPL**: `read()` is an estimate from the microphone datasheet, plus
  the calibration stored on the board when there is one. It is not
  A-weighted: a low rumble reads louder than on a sound meter in dB(A).

## What to observe

- Talk, clap or play music next to the board: the gauge follows within a
  window, and the bottom line keeps the loudest moment.
- Above about 100 dB SPL the microphone clips at the default volume: the
  gauge stays full.
