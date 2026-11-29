# Clap switch

Each hand clap turns the blue LED of the board on or off. The screen shows
the state of the LED and the number of claps, and the serial console prints
one line per clap.

## Hardware

- 1 STeaMi board, any release (V1a, V1b or V1c)
- Firmware v0.44.0 or later (see [`sound/README.md`](../README.md))

## Run

```bash
cd sound/clap_led
mpremote mount . run main.py
```

Clap your hands near the board.

## How it works

- **Short windows**: `mic.set_window(10)` makes the microphone measure the
  sound over windows of 10 ms. A clap lasts a few milliseconds: over a short
  window it stands far above the background, where a long window would
  average it with the silence around it.
- **Threshold**: `mic.is_loud(CLAP_DB)` is `True` when the last window is
  louder than `CLAP_DB` (80 dB SPL).
- **Echo**: after a clap, the program ignores the sound for `HOLD_OFF_MS`
  (300 ms), then drops the window waiting at that moment, so that the echo
  of the same clap does not count twice.
- **Screen**: the screen is redrawn only after a clap, during those 300 ms.
  Drawing a frame can take longer than a 10 ms window, and a clap made
  while drawing could be missed.
- **Screen first**: the screen is created and started before the
  microphone (see [`sound/README.md`](../README.md)).

## Tuning

| Constant | Default | Change it when |
| --- | --- | --- |
| `CLAP_DB` | 80 dB SPL | the room is noisy (raise it) or the claps are not detected from far (lower it) |
| `HOLD_OFF_MS` | 300 ms | one clap counts twice (raise it) or fast claps are missed (lower it) |

`CLAP_DB` must stay well above the level of the room, which
[`sound_meter`](../sound_meter/) shows.

The board LEDs are driven on or off, without dimming: they have no PWM
channel on the STeaMi.
